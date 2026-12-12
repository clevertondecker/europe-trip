"""DATA62 nominal reviewed rail compositions from exact retained GTFS rows.

Kehl temporary closure is not a structural veto (DATA61A). No assertion
of circulation on the affected day or of a confirmed 2027 schedule.
"""
DAY = "2026-12-20"
CHECKED = "2026-12-11"
FEEDS = {
    "germany_regional": ("https://mobilitydatabase.org/feeds/gtfs/mdb-1089",
        "5b8c8d3a9a93b55748a257f4ef74f567cb4213ba638ba2122ed066c630be99e3", 48860513713, 16561049991),
    "germany_regional_data61": ("https://mobilitydatabase.org/feeds/gtfs/mdb-1089",
        "5b8c8d3a9a93b55748a257f4ef74f567cb4213ba638ba2122ed066c630be99e3", 48846180667, 16556316375),
}
ARTIFACT_SHA256 = {
    16561049991: "eb4ebcc7298b86c867675fcb9f1030f32510a373cc1942f7dd0e22ec41287724",
    16556316375: "e76eb49d19636dbb159d5edba7a3127c5e4d94c45e31e785bfbd5a3facc20c24",
}
_STOP_ROWS = {
    ("germany_regional", "7knu"): ("Freiburg, Hauptbahnhof", "6vyg", "freiburg", 47.996544, 7.840532),
    ("germany_regional", "27qq"): ("Achern", "92s7", "achern", 48.63399, 8.065324),
    ("germany_regional", "523j"): ("Kehl", "1clt", "kehl", 48.576656, 7.806556),
    ("germany_regional_data61", "elit"): ("Stuttgart Hbf", "7zm5", "stuttgart", 48.78478, 9.182757),
    ("germany_regional_data61", "7dnn"): ("Karlsruhe-Durlach", "96hz", "karlsruhe_durlach", 49.002327, 8.462822),
    ("germany_regional_data61", "9fej"): ("Baden-Baden", "1gjz", "baden_baden", 48.790325, 8.190831),
}
STOPS = {k: v[:3] for k,v in _STOP_ROWS.items()}
RAW = {
    "data62-c01": ("germany_regional", "RE7 (GTFS r84l)", "r84l", "ln", "4n", "2",
        ("1zi", "20261213", "20261228", "1111111", ()),
        ("7knu", 10, "15:46", "", ""), ("27qq", 22, "16:51", "", "")),
    "data62-c02": ("germany_regional", "RB45 (GTFS eaho)", "eaho", "a7", "3c", "2",
        ("1lk", "20261213", "20261227", "0000011", ()),
        ("27qq", 29, "17:36", "", ""), ("523j", 30, "17:51", "1", "")),
    "data62-c03": ("germany_regional_data61", "RE1 (GTFS v2qe)", "v2qe", "gr", "v", "2",
        ("1zi", "20261213", "20261228", "1111111", ()),
        ("elit", 0, "15:32", "", "1"), ("7dnn", 5, "16:20", "", "")),
    "data62-c04": ("germany_regional_data61", "RB45 (GTFS eaho)", "eaho", "a7", "3c", "2",
        ("1lk", "20261213", "20261227", "0000011", ()),
        ("7dnn", 14, "16:41", "", ""), ("9fej", 24, "17:17", "", "")),
}
CHAINS = {("freiburg","kehl"): ("data62-c01","data62-c02"),
          ("stuttgart","baden_baden"): ("data62-c03","data62-c04")}
ROLES = {("freiburg","kehl"): "base_to_destination",
         ("stuttgart","baden_baden"): "destination_to_base"}
CAPTURES = {}


def endpoint(p):
    # GTFS blank pickup/dropoff means regular service; preserve RAW.
    return [*p[:3], p[3] or "0", p[4] or "0"]


for cid, (feed, service, trip, route, agency, kind, cal, a, b) in RAW.items():
    source,digest,run,artifact = FEEDS[feed]
    CAPTURES[cid] = dict(feed=feed, service=service, trip_id=trip, route_id=route,
        agency_id=agency, route_type=kind, calendar=cal, origin=endpoint(a), destination=endpoint(b),
        frequency_templates=[], source_url=source, feed_sha256=digest, run_id=run, artifact_id=artifact,
        access_method="reviewed_gtfs_rows", service_date=DAY)

CONNECTIONS = {}
for ids in CHAINS.values():
    left,right = (CAPTURES[c] for c in ids)
    f, sid = left["feed"], left["destination"][0]
    if (f, sid) != (right["feed"], right["origin"][0]):
        raise ValueError("DATA62 exact stop transfer required")
    name,_,place = STOPS[f,sid]
    CONNECTIONS[ids] = (name,place,20,None)


def composition_id(a,b):
    return f"data62-gtfs-{a}-{b}-{DAY}"


def build_row(key):
    from rec06_data52_crossfeed import minute
    ids = CHAINS[key]
    first, last = CAPTURES[ids[0]], CAPTURES[ids[-1]]
    start, end = first["origin"][2], last["destination"][2]
    duration = minute(end) - minute(start)
    context = ("Interdição temporária Offenburg–Kehl: horário nominal, não comprova circulação nessa data. "
               if key == ("freiburg", "kehl") else
               "Alternativa regional com troca em Karlsruhe-Durlach; o trecho usado termina em Baden-Baden antes de Kehl. "
               "Não é o ICE direto mais rápido ainda sem corroboração. ")
    return dict(base_id=key[0], destination_id=key[1], direction_scope=ROLES[key],
        mode="rail", kind="official_composed_rail_schedule", duration_kind="composed_schedule_elapsed",
        duration_min=duration, average_min=None, price_range_eur=None, price_scope=None,
        source_url=first["source_url"], checked_at=CHECKED, service_date=DAY,
        origin_station=STOPS[first["feed"],first["origin"][0]][0],
        destination_station=STOPS[last["feed"],last["destination"][0]][0],
        composition_id=composition_id(*key), service_sample=dict(date=DAY, departure_local=start,
            arrival_local=end, duration_min=duration, transfers=1),
        valid_for_2027=False, return_verified=False,
        notes="DATA62: composição ferroviária nominal de horários oficiais. " + context +
            "Margem de conexão editorial, sem garantia de operação, mínimo, frequência, preço ou disponibilidade em 2027.")
