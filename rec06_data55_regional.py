"""DATA55 reviewed original SNCF GTFS records; not operational guarantees."""

from rec06_data52_crossfeed import FEEDS as DATA52_FEEDS, STOPS as DATA52_STOPS, CAPTURES as DATA52_CAPTURES, CONNECTIONS as DATA52_CONNECTIONS

import rec06_data53_crossfeed as DATA53

DAY = "2026-12-20"
FEEDS = {"sncf": ("https://transport.data.gouv.fr/datasets/horaires-sncf",
    "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350",
    48686207824, 16473623333)}
FEEDS.update({k: DATA52_FEEDS[k] for k in ("eurostar", "sncf_eurostar")})
FEEDS.update({k: DATA53.FEEDS[k] for k in ("sncb", "sncf_belgian", "swiss")})
FEEDS["sncf_reuse"] = ("https://transport.data.gouv.fr/datasets/horaires-sncf",
    FEEDS["sncf"][1], 48687735298, 16474152903)
ARTIFACT_SHA256 = "db12a98556783de124e2c6c102dc347929684ada036f1684d29d7e6163a87884"
REVIEW_RUN = 48686959790

STOPS = {
    ("sncf", "StopPoint:OCETrain TER-" + code): (label, "StopArea:OCE" + code, key)
    for code, label, key in (
        ("85000109", "Basel SBB", "basel"),
        ("87182063", "Mulhouse", "mulhouse"),
        ("87184002", "Belfort-Ville", "belfort"),
        ("87212027", "Strasbourg", "strasbourg"),
        ("87212225", "Saverne", "saverne"),
        ("87214056", "Sélestat", "selestat"),
    )
}
STOPS.update({k: v for k, v in DATA52_STOPS.items() if k[0] in ("eurostar", "sncf_eurostar")})
STOPS.update({k: v for k, v in DATA53.STOPS.items() if k[0] in ("sncb", "sncf_belgian", "swiss")})
STOPS.update({("sncf_reuse", k[1]): v for k, v in list(STOPS.items()) if k[0] == "sncf"})


def endpoint(code, seq, clock, pickup, dropoff):
    return ("StopPoint:OCETrain TER-" + code, seq, clock, pickup, dropoff)


def capture(service, trip, route, sid, origin, dest, feed="sncf"):
    source, digest, run, artifact = FEEDS[feed]
    return dict(feed=feed, service=service, trip_id=trip, route_id=route,
                agency_id="1187", route_type="2",
                calendar=(sid, None, None, None, (("20261220", "1"),)),
                origin=origin, destination=dest, frequency_templates=[],
                source_url=source, feed_sha256=digest, run_id=run, artifact_id=artifact,
                access_method="reviewed_gtfs_rows", service_date=DAY)


TER96236 = "OCESN96236F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87212027:6:1909:20261220"
K200 = "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:"
CAPTURES = {
    "basel-strasbourg": capture("TER 96236", TER96236, K200, "000161",
        endpoint("85000109", 0, "17:51", "0", "1"), endpoint("87212027", 5, "19:09", "1", "0")),
    "mulhouse-strasbourg": capture("TER 96236", TER96236, K200, "000161",
        endpoint("87182063", 2, "18:15", "0", "0"), endpoint("87212027", 5, "19:09", "1", "0")),
    "belfort-mulhouse": capture("TER 830439",
        "OCESN830439F1187_F:TER:FR:Line::B8877FA9-B743-4894-9C3C-F80156E0477E::87184002:87182063:6:1739:20270530",
        "FR:Line::B8877FA9-B743-4894-9C3C-F80156E0477E:", "000010",
        endpoint("87184002", 0, "17:06", "0", "1"), endpoint("87182063", 5, "17:39", "1", "0")),
    "strasbourg-saverne": capture("TER 835052",
        "OCESN835052F1187_F:TER:FR:Line::2C079CBF-7595-43CE-832C-579C8E86D6E5::87212027:87141002:7:2117:20270530",
        "FR:Line::2C079CBF-7595-43CE-832C-579C8E86D6E5:", "005460",
        endpoint("87212027", 0, "19:49", "0", "1"), endpoint("87212225", 2, "20:13", "0", "0")),
}
CAPTURES.update({k: DATA52_CAPTURES[k] for k in ("es9334", "tgv9874")})
CAPTURES.update({k: DATA53.CAPTURES[k] for k in ("ic2810", "tgv9874_be", "re4274", "ic978")})
CAPTURES.update({
    "strasbourg-selestat": capture("TER 96281",
        "OCESN96281F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::87212027:87182063:4:1914:20261220",
        K200, "000161", endpoint("87212027", 0, "18:21", "0", "1"),
        endpoint("87214056", 1, "18:39", "0", "0"), "sncf_reuse"),
    "basel-selestat": capture("TER 96238", DATA53.CAPTURES["ter38s"]["trip_id"],
        K200, "001244", endpoint("85000109", 0, "18:21", "0", "1"),
        endpoint("87214056", 4, "19:17", "0", "0"), "sncf_reuse"),
    "basel-strasbourg-late": capture("TER 96238", DATA53.CAPTURES["ter38s"]["trip_id"],
        K200, "001244", endpoint("85000109", 0, "18:21", "0", "1"),
        endpoint("87212027", 5, "19:39", "1", "0"), "sncf_reuse"),
    "strasbourg-saverne-late": capture("TER 832054",
        "OCESN832054F1187_F:TER:FR:Line::04343a9d-34d6-4020-b500-2501e4609400::87214056:87215012:24:2157:20270530",
        "FR:Line::04343a9d-34d6-4020-b500-2501e4609400:", "005218",
        endpoint("87212027", 10, "20:54", "0", "0"),
        endpoint("87212225", 20, "21:37", "0", "0"), "sncf_reuse"),
})
# Same stop IDs; no retained transfer rule. Editorial minimum only.
CONNECTIONS = {
    ("basel-strasbourg", "strasbourg-saverne"): ("Strasbourg", "strasbourg", 20, None),
    ("belfort-mulhouse", "mulhouse-strasbourg"): ("Mulhouse", "mulhouse", 20, None),
    ("mulhouse-strasbourg", "strasbourg-saverne"): ("Strasbourg", "strasbourg", 20, None),
}
CONNECTIONS[("es9334", "tgv9874")] = DATA52_CONNECTIONS[("es9334", "tgv9874")]
CONNECTIONS[("tgv9874", "strasbourg-saverne")] = ("Strasbourg", "strasbourg", 20, None)
CONNECTIONS.update({
    ("ic2810", "tgv9874_be"): DATA53.CONNECTIONS[("ic2810", "tgv9874_be")],
    ("tgv9874_be", "strasbourg-selestat"): ("Strasbourg", "strasbourg", 20, None),
    ("tgv9874_be", "strasbourg-saverne"): ("Strasbourg", "strasbourg", 20, None),
    ("tgv9874", "strasbourg-selestat"): ("Strasbourg", "strasbourg", 20, None),
    ("re4274", "ic978"): DATA53.CONNECTIONS[("re4274", "ic978")],
    ("ic978", "basel-selestat"): ("Basel SBB", "basel", 20, None),
    ("ic978", "basel-strasbourg-late"): ("Basel SBB", "basel", 20, None),
    ("basel-strasbourg-late", "strasbourg-saverne-late"): ("Strasbourg", "strasbourg", 20, None),
})
CHAINS = {
    ("amsterdam", "selestat"): ("es9334", "tgv9874", "strasbourg-selestat"),
    ("bruges_be", "selestat"): ("ic2810", "tgv9874_be", "strasbourg-selestat"),
    ("bruges_be", "saverne"): ("ic2810", "tgv9874_be", "strasbourg-saverne"),
    ("oeschinen", "selestat"): ("re4274", "ic978", "basel-selestat"),
    ("oeschinen", "saverne"): ("re4274", "ic978", "basel-strasbourg-late", "strasbourg-saverne-late"),
    ("amsterdam", "saverne"): ("es9334", "tgv9874", "strasbourg-saverne"),
    ("basel", "saverne"): ("basel-strasbourg", "strasbourg-saverne"),
    ("belfort", "saverne"): ("belfort-mulhouse", "mulhouse-strasbourg", "strasbourg-saverne"),
}
ROLES = {
    ("amsterdam", "selestat"): "destination_to_base",
    ("bruges_be", "selestat"): "destination_to_base",
    ("bruges_be", "saverne"): "destination_to_base",
    ("oeschinen", "selestat"): "destination_to_base",
    ("oeschinen", "saverne"): "destination_to_base",
    ("amsterdam", "saverne"): "destination_to_base",
    ("basel", "saverne"): "destination_to_base",
    ("belfort", "saverne"): "base_to_destination",
}


def composition_id(origin, dest):
    return f"data55-regional-gtfs-{origin}-{dest}-{DAY}"
