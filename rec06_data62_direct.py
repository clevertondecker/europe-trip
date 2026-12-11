"""DATA62: exact reviewed direct GTFS pairs, not a generic admission bypass.

Use the existing source-crosscheck contract; registry binds raw captures,
station identities and the actual physical direction. Distinct publications
of SNCF schedules are shared-operator corroboration, never independent.
"""
from copy import deepcopy
from datetime import date
from math import cos, hypot, radians
from rec06_data52_crossfeed import validate_capture

DAY = "2026-12-20"
CHECKED = "2026-12-11"
RELATION_SOURCE = "https://opentransportdata.swiss/en/cookbook/big-picture/"
FEEDS = {
    "sncf": ("https://transport.data.gouv.fr/datasets/horaires-sncf",
             "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350", 48846180667, 16556920433),
    "swiss": ("https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020",
              "dfb40cbdda78525aafb423cbcd2a10ea093cc8cfb3f0b3c5922ec0316d0d3736", 48846180667, 16557246255),
}
ARTIFACT_SHA256 = {
    16556920433: "4268803e5a1abb2db3c96837f8ff2fb2e2195142327b625c8e6d69a7fcee2cd8",
    16557246255: "db984fd223fd760e2742d1cd162df019582cb225f559a9b4c335c5f99b88663e",
}
RETRIEVED = {"sncf": "2026-12-11T18:20:43.825572+00:00",
             "swiss": "2026-12-11T18:23:09.956014+00:00"}
PROVIDERS = {"sncf": ("SNCF GTFS", "operator"), "swiss": ("Swiss SKI GTFS (SNCF timetable)", "same_operator_feed")}
# Exact raw stop IDs, labels, parent and coordinates retained in DATA61.
# Paris-Est is an explicit reviewed alias of Paris Est, not a city-wide match.
_STOP_ROWS = {
    ("sncf", "StopPoint:OCETrain TER-87171553"): ("Épernay", "StopArea:OCE87171553", "epernay", 49.046289, 3.959798),
    ("sncf", "StopPoint:OCETrain TER-87171009"): ("Reims", "StopArea:OCE87171009", "reims", 49.259602, 4.023920),
    ("sncf", "StopPoint:OCETGV INOUI-87113001"): ("Paris Est", "StopArea:OCE87113001", "paris", 48.876742, 2.358424),
    ("sncf", "StopPoint:OCETGV INOUI-87171009"): ("Reims", "StopArea:OCE87171009", "reims", 49.259602, 4.023920),
    ("swiss", "8717155"): ("Épernay", "Parent8717155", "epernay", 49.04656973, 3.96008818),
    ("swiss", "8717100"): ("Reims", "Parent8717100", "reims", 49.25924572, 4.02415603),
    ("swiss", "8711300"): ("Paris-Est", "Parent8711300", "paris", 48.87697885, 2.35911967),
}
STOPS = {k: v[:3] for k, v in _STOP_ROWS.items()}
LINKS = {
    ("StopPoint:OCETrain TER-87171553", "8717155"),
    ("StopPoint:OCETrain TER-87171009", "8717100"),
    ("StopPoint:OCETGV INOUI-87113001", "8711300"),
    ("StopPoint:OCETGV INOUI-87171009", "8717100"),
}
RAW = {
    "data62-epernay-sncf": ("sncf", "839941", "OCESN839941F1187_F:TER:FR:Line::F5BCEFBC-8297-4542-9B8C-14358B248111::87171553:87171009:8:1836:20270531",
        "FR:Line::F5BCEFBC-8297-4542-9B8C-14358B248111:", "1187", "2", ("005976", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCETrain TER-87171553", 0, "18:02", "0", "1"),
        ("StopPoint:OCETrain TER-87171009", 7, "18:36", "1", "0")),
    "data62-epernay-swiss": ("swiss", "839941", ".ojp-91-C73.1.TA.25.j27", "91-C73-j27-1", "87_LEX", "106",
        ("TA+l3j00", "20261213", "20271211", "1000110", (("20261220", "1"),)),
        ("8717155", 1, "18:02", "0", "0"), ("8717100", 8, "18:36", "0", "0")),
    "data62-paris-sncf": ("sncf", "2743", "OCESN2743F1187_F:OUI:FR:Line::0DDDEAB2-4EBA-4985-96AB-1DEDD0F4902D::87113001:87171009:2:1614:20270530",
        "FR:Line::0DDDEAB2-4EBA-4985-96AB-1DEDD0F4902D:", "1187", "2", ("001616", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCETGV INOUI-87113001", 0, "15:28", "0", "1"),
        ("StopPoint:OCETGV INOUI-87171009", 1, "16:14", "1", "0")),
    "data62-paris-swiss": ("swiss", "2743", ".ojp-91-801-A.1.TA.56.j27", "91-801-A-j27-1", "87_LEX", "101",
        ("TA+va800", "20261213", "20271211", "0000001", ()),
        ("8711300", 1, "15:28", "0", "0"), ("8717100", 2, "16:14", "0", "0")),
}
HIGH_SPEED = {("swiss", ".ojp-91-801-A.1.TA.56.j27", "91-801-A-j27-1", "87_LEX")}
REVIEWS = {
    "data62-direct-epernay-reims": (("epernay", "reims"), "destination_to_base", ("data62-epernay-sncf", "data62-epernay-swiss")),
    "data62-direct-paris-reims": (("paris", "reims"), "destination_to_base", ("data62-paris-sncf", "data62-paris-swiss")),
}


def require(ok):
    if not ok:
        raise ValueError("Invalid DATA62 reviewed direct service")


def seconds(clock):
    h, m = map(int, clock.split(":"))
    require(0 <= h < 24 and 0 <= m < 60 and clock == f"{h:02}:{m:02}")
    return 3600*h + 60*m


def capture(cid):
    f, service, trip, route, agency, kind, cal, a, b = RAW[cid]
    source, digest, run, artifact = FEEDS[f]
    c = dict(feed=f, service=service, trip_id=trip, route_id=route, agency_id=agency,
             route_type=kind, calendar=cal, origin=a, destination=b, frequency_templates=[],
             source_url=source, feed_sha256=digest, run_id=run, artifact_id=artifact,
             access_method="reviewed_gtfs_rows", service_date=DAY)
    validate_capture(c, date.fromisoformat(DAY), feeds=FEEDS, stops=STOPS, high_speed_trips=HIGH_SPEED)
    return c


def _link(a, b):
    require((a, b) in LINKS)
    x, y = _STOP_ROWS["sncf", a], _STOP_ROWS["swiss", b]
    require(x[2] == y[2] and 111000*hypot(x[3]-y[3], (x[4]-y[4])*cos(radians(x[3]))) <= 100)


def _observations(review_id):
    key, _, ids = REVIEWS[review_id]
    left, right = [capture(cid) for cid in ids]
    require(left["feed"] == "sncf" and right["feed"] == "swiss")
    require(left["service"] == right["service"])
    for k, place in zip(("origin", "destination"), key):
        _link(left[k][0], right[k][0])
        require(STOPS[left["feed"], left[k][0]][2] == place)
        require(left[k][2] == right[k][2])
    labels = [STOPS[left["feed"], left[k][0]][0] for k in ("origin", "destination")]
    result = []
    for cid, c in zip(ids, (left, right)):
        a, b = c["origin"], c["destination"]
        f = c["feed"]
        source, digest, run, artifact = FEEDS[f]
        provider, relation = PROVIDERS[f]
        elapsed = seconds(b[2]) - seconds(a[2])
        result.append(dict(data62_capture_id=cid, mode="rail", origin_station=labels[0],
            destination_station=labels[1], endpoint_status="named_endpoints", duration_min=elapsed//60,
            duration_kind="dated_service", service_date=DAY, departure_local=a[2], arrival_local=b[2],
            transfers=0, service_id=c["service"], average_min=None, checked_at=CHECKED,
            source_url=source, provider=provider, capture_origin="current_gtfs", feed_relation=relation,
            gtfs_capture=dict(feed=f, archive_sha256=digest, retrieved_at=RETRIEVED[f],
                run_id=run, artifact_id=artifact, trip_id=c["trip_id"], calendar_service_id=c["calendar"][0],
                origin_stop_id=a[0], destination_stop_id=b[0], origin_stop_sequence=a[1], destination_stop_sequence=b[1],
                departure_seconds=seconds(a[2]), arrival_seconds=seconds(b[2]), route_type=c["route_type"], service_date=DAY)))
    return result


def validate_observation(item):
    try:
        cid = item["data62_capture_id"]
        matches = [o for rid in REVIEWS for o in _observations(rid) if o["data62_capture_id"] == cid]
        require(len(matches) == 1 and item == matches[0])
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError("Invalid DATA62 direct observation") from exc


def build_row(review_id):
    key, role, _ = REVIEWS[review_id]
    observations = _observations(review_id)
    s = observations[0]
    return dict(base_id=key[0], destination_id=key[1], direction_scope=role, mode="rail",
        kind="official_dated_rail_service", duration_kind="service_duration", duration_min=s["duration_min"],
        average_min=None, price_range_eur=None, price_scope=None, source_url=s["source_url"],
        origin_station=s["origin_station"], destination_station=s["destination_station"], service_date=DAY,
        checked_at=CHECKED, valid_for_2027=False, return_verified=False, data62_direct_review_id=review_id,
        service_sample=dict(date=DAY, departure_local=s["departure_local"], arrival_local=s["arrival_local"],
                            duration_min=s["duration_min"], transfers=0),
        source_crosscheck=dict(status="corroborated", concordance="same_duration_shared_operator_feed",
                               agreement_kind="exact_dated_service", observations=observations, checked_at=CHECKED),
        notes="DATA62: duas publicações de horários do mesmo operador SNCF (SNCF e SKI suíço); "
              "serviço, estações, calendário e relógios exatos. Sem independência operacional, mínimo, frequência, preço ou validade 2027.")


def validate_review(row):
    try:
        expected = build_row(row["data62_direct_review_id"])
        require(row == expected)
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError("Invalid DATA62 direct review binding") from exc


def is_admission(row):
    try:
        return row == build_row(row["data62_direct_review_id"])
    except (KeyError, TypeError, ValueError, IndexError):
        return False
